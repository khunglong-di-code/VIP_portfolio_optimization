import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from numbers import Integral, Real
from time import perf_counter, process_time

def check_vector(v, shape, name="Nghiệm"):
    """
    Kiểm tra vectơ:
        1. Đúng kích thước
        2. Không chứa NaN hoặc Inf

    Input:
        v     : vectơ cần kiểm tra
        shape : kích thước yêu cầu
        name  : tên vectơ để thông báo lỗi

    Output:
        Bản sao vector NumPy thực, một chiều, không rỗng và hữu hạn.
        shape=None cho phép suy ra kích thước từ vector đầu tiên.
    """

    if np.iscomplexobj(v):
        raise ValueError(f"{name} phải là vector thực.")
    try:
        v = np.asarray(v, dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} phải là vector số thực.") from exc

    if v.ndim != 1 or v.size == 0:
        raise ValueError(f"{name} phải là vector một chiều không rỗng.")

    if shape is not None and v.shape != shape:
        raise ValueError(f"{name} sai kích thước.")

    if not np.isfinite(v).all():
        raise ValueError(f"{name} có NaN hoặc Inf.")

    return v.copy()


def validate_solver_inputs(max_iter, tol, store_y, **controls):
    """Kiểm tra kiểu/hữu hạn; miền tham số toán học giữ ở từng solver."""
    if isinstance(max_iter, (bool, np.bool_)) or not isinstance(max_iter, Integral) or max_iter < 1:
        raise ValueError("max_iter phải là số nguyên dương.")
    if not isinstance(store_y, (bool, np.bool_)):
        raise ValueError("store_y phải là boolean.")
    for name, value in dict(tol=tol, **controls).items():
        if (isinstance(value, (bool, np.bool_)) or not isinstance(value, Real)
                or not np.isfinite(value)):
            raise ValueError(f"{name} phải là số thực hữu hạn.")
    if tol <= 0:
        raise ValueError("tol phải dương và hữu hạn.")


def checked_norm(v, ord=None):
    """Giữ phép tính norm cũ; báo lỗi overflow/NaN, không thêm epsilon."""
    with np.errstate(over="ignore", invalid="ignore"):
        result = float(np.linalg.norm(v, ord=ord))
    if not np.isfinite(result):
        raise ValueError("Norm/residual không hữu hạn.")
    return result


class SolverMonitor:
    """Đếm lời gọi thật, bảo vệ vector khỏi callback mutate và đo wall time.

    Bắt đầu sau validation, kết thúc khi tạo metadata; bao gồm copy, history
    và kiểm tra dừng. Chỉ gọi chẩn đoán khi có cấu hình stopping, với bộ đếm
    riêng. time_history[k] gồm kiểm tra dừng của vòng k, mốc 0 bằng 0;
    elapsed_time gồm cả chẩn đoán cuối. CPU đo riêng bằng process_time.
    """

    def __init__(self, B, prox, shape, store_y, stopping=None):
        if not callable(B) or not callable(prox):
            raise ValueError("B và prox phải callable.")
        self._B, self._prox, self.shape = B, prox, shape
        self.n_B = self.n_prox = 0
        self.time_history = {0: 0.0}
        self.gamma_used_history = {}
        self.gamma_next_history = {}
        self.y_history = {} if store_y else None
        self.tracker = None
        if stopping is not None:
            from stopping_criteria import ResidualTracker
            self.tracker = ResidualTracker(stopping, B, prox, shape)
        self.index = 0
        self.failed = False
        self.error_message = None
        self.started = perf_counter()
        self.cpu_started = process_time()

    def B(self, x):
        argument = check_vector(x, self.shape, "Đầu vào B")
        self.n_B += 1
        return check_vector(self._B(argument), self.shape, "B trả về")

    def prox(self, z, gamma):
        argument = check_vector(z, self.shape, "Đầu vào prox")
        if not np.isfinite(gamma) or gamma <= 0:
            raise ValueError("Bước prox phải dương hữu hạn.")
        self.n_prox += 1
        return check_vector(self._prox(argument, gamma), self.shape, "prox trả về")

    def check_initial(self, x):
        if self.tracker is None or not self.tracker.config.check_initial:
            return False
        return self.tracker.evaluate(0, x, None)

    def should_stop(self, residual, tol):
        return residual <= tol if self.tracker is None else self.tracker.stop_met

    def fail(self, exc):
        # API cũ vẫn raise; chỉ tùy chọn stopping mới nhận kết quả lỗi có trạng thái.
        if self.tracker is None:
            raise exc
        self.failed = True
        self.error_message = f"{type(exc).__name__}: {exc}"
        self.tracker.stop_met = False

    def finalize(self, x, residual):
        if self.tracker is not None and not self.failed:
            try:
                self.tracker.finalize(self.index, x, residual)
            except (ValueError, ArithmeticError, RuntimeError) as exc:
                self.fail(exc)

    def convergence(self, legacy_converged):
        if self.tracker is None:
            return legacy_converged
        return bool(not self.failed and self.tracker.stop_met
                    and self.tracker.summary()["optimality_met"] is True)

    def record(self, k, gamma_used, gamma_next, y, *, x=None, residual=None):
        for step in (gamma_used, gamma_next):
            if not np.isfinite(step) or step <= 0:
                raise ValueError("Cỡ bước phải dương hữu hạn.")
        self.gamma_used_history[k] = float(gamma_used)
        self.gamma_next_history[k] = float(gamma_next)
        if self.y_history is not None:
            self.y_history[k] = y.copy()
        self.index = k
        if self.tracker is not None:
            self.tracker.evaluate(k, x, residual)
        self.time_history[k] = perf_counter() - self.started

    def finish(self, converged):
        result = {
            "stop_reason": "step_tolerance" if converged else "max_iter",
            "elapsed_time": perf_counter() - self.started,
            "time_history": self.time_history,
            "n_B": self.n_B,
            "n_prox": self.n_prox,
            "gamma_used_history": self.gamma_used_history,
            "gamma_next_history": self.gamma_next_history,
            "cpu_seconds": process_time() - self.cpu_started,
        }
        if self.tracker is not None:
            result.update(self.tracker.summary())
            result["stop_reason"] = ("computational_error" if self.failed else
                                     f"case_{self.tracker.config.case}_tolerance" if self.tracker.stop_met else "max_iter")
            result["status"] = "computational_error" if self.failed else "stopped" if self.tracker.stop_met else "max_iter"
            result["error_message"] = self.error_message
            if self.failed:
                result["optimality_met"] = None
        else:
            result.update(stop_met=converged, feasible_met=None, optimality_met=None,
                          n_B_stopping=0, n_prox_stopping=0, n_B_diagnostic=0, n_prox_diagnostic=0,
                          status="stopped" if converged else "max_iter", error_message=None)
        result["n_B_total"] = self.n_B + result["n_B_stopping"] + result["n_B_diagnostic"]
        result["n_prox_total"] = self.n_prox + result["n_prox_stopping"] + result["n_prox_diagnostic"]
        if self.y_history is not None:
            result["y_history"] = self.y_history
        return result

def show_iteration_table(result, decimals=8):

    rows = []

    has_gamma = "gamma_history" in result

    for k, x in sorted(result["res"].items()):

        vector_str = np.array2string(
            x,
            precision=decimals,
            separator=", ",
            suppress_small=False,
            threshold=np.inf,
            max_line_width=100000
        )

        row = {
            "Iteration (k)": k,
            "x^k (vector)": vector_str,
            "Residual ||x^k - x^(k-1)||₂":
                result["residual_history"].get(k, np.nan)
        }

        if has_gamma:
            row["Gamma"] = result["gamma_history"].get(k, np.nan)

        row["Final"] = k == result["iterations"]

        rows.append(row)

    table = pd.DataFrame(rows)

    table["Residual ||x^k - x^(k-1)||₂"] = (
        table["Residual ||x^k - x^(k-1)||₂"]
        .map(
            lambda v: f"{v:.3e}"
            if pd.notna(v) else "—"
        )
    )

    if has_gamma:
        table["Gamma"] = table["Gamma"].map(
            lambda v: f"{v:.6e}"
            if pd.notna(v) else "—"
        )

    return table

def plot_convergence(results, tol=1e-8):

    plt.figure(figsize=(9, 5))

    for name, result in results.items():

        history = result["residual_history"]

        iterations = sorted(
            k for k in history
            if k > 0 and np.isfinite(history[k]) and history[k] > 0
        )

        residuals = [history[k] for k in iterations]

        plt.plot(
            iterations,
            residuals,
            linewidth=1.5,
            label=name
        )

    plt.axhline(
        y=tol,
        color="gray",
        linestyle="--",
        label=f"Tolerance ({tol:.0e})"
    )

    plt.yscale("log")

    plt.xlabel("Iteration (k)")
    plt.ylabel(r"$\|x^k-x^{k-1}\|_2$")
    plt.title("Convergence Diagnostics")

    plt.grid(True, linestyle="--", alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.show()
