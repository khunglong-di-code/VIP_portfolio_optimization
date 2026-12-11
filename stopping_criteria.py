"""Phần dư chung; solver không chứa mô hình portfolio hoặc lựa chọn gamma_ref.

Tùy chọn mới dùng dấu < theo Sơn, trang in 41–42 (PDF 49–50).
Mặc định API solver cũ vẫn dùng <= tol=1e-8, không qua cấu hình này.
"""
from dataclasses import dataclass
from numbers import Integral, Real

import numpy as np

from common_libs import check_vector, checked_norm


def _nonnegative(value, name):
    if (isinstance(value, (bool, np.bool_)) or not isinstance(value, Real)
            or not np.isfinite(value) or value < 0):
        raise ValueError(f"{name} phải là số thực không âm hữu hạn.")
    return float(value)


def _positive(value, name):
    value = _nonnegative(value, name)
    if value == 0:
        raise ValueError(f"{name} phải dương.")
    return value


def iterate_residual(x_new, x_old):
    """Case 1 tại điểm vừa cập nhật; chưa có r_x tại điểm khởi tạo."""
    x_new = check_vector(x_new, None, "x_new")
    x_old = check_vector(x_old, x_new.shape, "x_old")
    return checked_norm(x_new - x_old)


def portfolio_feasibility(x, mean_returns, rho, *, no_short=True):
    """Chỉ đo ràng buộc, không tạo mô hình tối ưu hoặc chứng nhận tối ưu."""
    x = check_vector(x, None, "x")
    mean_returns = check_vector(mean_returns, x.shape, "mean_returns")
    if isinstance(rho, (bool, np.bool_)) or not isinstance(rho, Real) or not np.isfinite(rho):
        raise ValueError("rho phải là số thực hữu hạn.")
    if not isinstance(no_short, (bool, np.bool_)):
        raise ValueError("no_short phải là boolean.")
    residual = abs(mean_returns @ x - rho) + abs(np.sum(x) - 1)
    if no_short:
        residual += checked_norm(np.minimum(x, 0), ord=1)
    return _nonnegative(residual, "r_feas")


def make_portfolio_feasibility(mean_returns, rho, *, no_short=True):
    """Tạo callback độc lập, sao chép vector tham số do người dùng cung cấp."""
    mean_returns = check_vector(mean_returns, None, "mean_returns")
    portfolio_feasibility(np.zeros_like(mean_returns), mean_returns, rho, no_short=no_short)
    return lambda x: portfolio_feasibility(x, mean_returns, rho, no_short=no_short)


def fixed_point_residual(x, B, prox, gamma_ref):
    """Phần dư VIP tổng quát với bước tham chiếu cố định, độc lập gamma_k."""
    gamma_ref = _positive(gamma_ref, "gamma_ref")
    if not callable(B) or not callable(prox):
        raise ValueError("B và prox phải callable.")
    x = check_vector(x, None, "x")
    Bx = check_vector(B(x.copy()), x.shape, "B(x)")
    z = check_vector(x - gamma_ref * Bx, x.shape, "x-gamma_ref*B(x)")
    y = check_vector(prox(z.copy(), gamma_ref), x.shape, "prox trả về")
    return checked_norm(x - y)


def vip_residual(x, B, prox, gamma_ref, feasibility=None):
    """Case 3; không có ràng buộc thì hạng khả thi bằng 0."""
    x = check_vector(x, None, "x")
    feas = 0.0 if feasibility is None else _nonnegative(feasibility(x.copy()), "r_feas")
    return _nonnegative(fixed_point_residual(x, B, prox, gamma_ref) + feas, "r_vi")


@dataclass(frozen=True)
class StoppingCriteria:
    """Cấu hình dùng chung cho cùng bài toán; tạo tracker riêng mỗi lần solve.

    gamma_ref bắt buộc do caller chọn, ví dụ 1/L khi L>0 đã biết.
    Chỉ tính case được chọn mỗi vòng; chẩn đoán cuối tính các phần dư còn thiếu
    đúng một lần và tách bộ đếm. record_history không tính thêm phần dư.
    """
    case: int
    gamma_ref: float
    feasibility: object = None
    tol: float = 1e-5
    strict: bool = True
    check_initial: bool = True
    record_history: bool = False
    final_diagnostics: bool = True

    def __post_init__(self):
        if isinstance(self.case, (bool, np.bool_)) or not isinstance(self.case, Integral) or self.case not in (1, 2, 3):
            raise ValueError("case phải là 1, 2 hoặc 3.")
        _positive(self.gamma_ref, "gamma_ref")
        _positive(self.tol, "tol")
        if self.feasibility is not None and not callable(self.feasibility):
            raise ValueError("feasibility phải callable hoặc None.")
        if self.case == 2 and self.feasibility is None:
            raise ValueError("Case 2 cần callback khả thi tường minh.")
        for name in ("strict", "check_initial", "record_history", "final_diagnostics"):
            if not isinstance(getattr(self, name), (bool, np.bool_)):
                raise ValueError(f"{name} phải là boolean.")

    def met(self, value):
        return bool(value < self.tol if self.strict else value <= self.tol)


class ResidualTracker:
    """Trạng thái một lần solve; chỉ dùng callback gốc, không tăng n_B chính."""
    def __init__(self, config, B, prox, shape):
        if not isinstance(config, StoppingCriteria):
            raise ValueError("stopping phải là StoppingCriteria hoặc None.")
        self.config, self.B, self.prox, self.shape = config, B, prox, shape
        self.n_B_stopping = self.n_prox_stopping = 0
        self.n_B_diagnostic = self.n_prox_diagnostic = 0
        self.n_feas_stopping = self.n_feas_diagnostic = 0
        self.history = {}
        self.values = dict(r_x=None, r_feas=None, r_fixed_point=None, r_vi=None)
        self.index = None
        self.stop_met = False

    def _point(self, k, r_x):
        if k != self.index:
            self.index = k
            self.values = dict(r_x=r_x, r_feas=None, r_fixed_point=None, r_vi=None)
        else:
            self.values["r_x"] = r_x

    def _feas(self, x, purpose):
        if self.values["r_feas"] is None:
            if self.config.feasibility is None:
                self.values["r_feas"] = 0.0
            else:
                name = "n_feas_" + purpose
                setattr(self, name, getattr(self, name) + 1)
                self.values["r_feas"] = _nonnegative(self.config.feasibility(x.copy()), "r_feas")

    def _fixed(self, x, purpose):
        if self.values["r_fixed_point"] is not None:
            return
        def B(v):
            name = "n_B_" + purpose
            setattr(self, name, getattr(self, name) + 1)
            return self.B(v)
        def prox(z, gamma):
            name = "n_prox_" + purpose
            setattr(self, name, getattr(self, name) + 1)
            return self.prox(z, gamma)
        self.values["r_fixed_point"] = fixed_point_residual(x, B, prox, self.config.gamma_ref)

    def _combine(self):
        if self.values["r_fixed_point"] is not None and self.values["r_feas"] is not None:
            self.values["r_vi"] = _nonnegative(self.values["r_fixed_point"] + self.values["r_feas"], "r_vi")

    def evaluate(self, k, x, r_x):
        self._point(k, r_x)
        x = check_vector(x, self.shape, "Điểm kiểm tra dừng")
        if self.config.case in (2, 3):
            self._feas(x, "stopping")
        if self.config.case == 3:
            self._fixed(x, "stopping")
        self._combine()
        key = {1: "r_x", 2: "r_feas", 3: "r_vi"}[self.config.case]
        value = self.values[key]
        self.stop_met = value is not None and self.config.met(value)
        if self.config.record_history:
            self.history[k] = self.values.copy()
        return self.stop_met

    def finalize(self, k, x, r_x):
        self._point(k, r_x)
        if self.config.final_diagnostics:
            self._feas(x, "diagnostic")
            self._fixed(x, "diagnostic")
            self._combine()
        # Không sửa history kiểm tra dừng bằng các chẩn đoán chạy sau solve.

    def summary(self):
        feasible = None if self.config.feasibility is None or self.values["r_feas"] is None else self.config.met(self.values["r_feas"])
        optimal = None if self.values["r_vi"] is None else self.config.met(self.values["r_vi"])
        result = dict(self.values, stop_met=self.stop_met, feasible_met=feasible,
                      optimality_met=optimal, stop_case=int(self.config.case),
                      gamma_ref=float(self.config.gamma_ref), stopping_tol=float(self.config.tol),
                      stopping_comparison="<" if self.config.strict else "<=")
        for name in ("n_B_stopping", "n_prox_stopping", "n_B_diagnostic", "n_prox_diagnostic",
                     "n_feas_stopping", "n_feas_diagnostic"):
            result[name] = getattr(self, name)
        if self.config.record_history:
            result["stopping_residual_history"] = self.history
        return result


def run_solver(solver, /, **kwargs):
    """Runner chung: không đổi cấu hình/gamma_ref hoặc phương trình solver."""
    return solver(**kwargs)
