import numpy as np
import pandas as pd
from common_libs import check_vector, checked_norm, validate_solver_inputs, SolverMonitor

def rmfbsm(x0, B, prox, gamma, theta, mu, max_iter=10000,
          tol=1e-8, iter_list=(1, 10, 100, 1000, 10000), *, store_y=False, stopping=None):
    """
    RELAXED FORWARD-BACKWARD SPLITTING METHOD (RFBSM)

    Bài toán:
        0 ∈ A(x) + B(x)

    Công thức lặp:
        y^k = J_(gamma_k*A)(x^k - gamma_k*B(x^k))

        x^(k+1) = (1-theta)*x^k + theta*y^k
                  + theta*gamma_k*(B(x^k)-B(y^k))

    Cập nhật cỡ bước:
        gamma_(k+1) = min(
            gamma_k,
            mu*||x^k-y^k|| / ||B(x^k)-B(y^k)||
        )

        Nếu mẫu số bằng 0, giữ nguyên gamma_k.

    Residual tại vòng k:
        r_k = ||x^k - x^(k-1)||_2

    Tiêu chuẩn dừng:
        residual <= tol

    Input:
        x0        : nghiệm khởi tạo, shape (N,)
        B         : toán tử đơn trị
        prox      : toán tử giải
        gamma     : cỡ bước khởi tạo
        theta     : tham số nới lỏng, 0 < theta <= 1
        mu        : tham số cập nhật cỡ bước, 0 < mu < 1
        max_iter  : số vòng lặp tối đa
        tol       : sai số cho phép
        iter_list : các vòng lặp cần lưu nghiệm

    Output:
        dict gồm nghiệm, lịch sử lặp, residual
        và lịch sử cỡ bước gamma.

    Metadata đo wall time bằng perf_counter, không phải CPU time.
    store_y=True lưu y_history; iter_list chọn iterate cần lưu.
    gamma_used_history[k] là bước đang dùng; gamma_next_history[k] là bước kế.
    stop_reason=step_tolerance chỉ xác nhận tiêu chuẩn dừng cũ.
    stopping=None giữ hành vi cũ. Truyền StoppingCriteria để chọn case 1/2/3;
    ngưỡng/dấu so sánh lấy từ cấu hình đó, không đổi tol mặc định API.
    Với tùy chọn mới, converged chỉ True khi stop_met và r_vi đạt ngưỡng.
    Lỗi số học/toán tử khi solve trả trạng thái computational_error; lỗi
    validation đầu vào vẫn raise. Chi tiết phần dư/bộ đếm ở stage_02.md.
    """
    validate_solver_inputs(max_iter, tol, store_y, gamma=gamma, theta=theta, mu=mu)
    x = check_vector(x0, None, "x0")

    if not np.isfinite(gamma) or gamma <= 0:
        raise ValueError("gamma phải là số dương hữu hạn.")

    if not np.isfinite(theta) or not (0 < theta <= 1):
        raise ValueError("theta phải thuộc (0, 1].")

    if not np.isfinite(mu) or not (0 < mu < 1):
        raise ValueError("mu phải thuộc (0, 1).")

    monitor = SolverMonitor(B, prox, x.shape, store_y, stopping=stopping)
    B, prox = monitor.B, monitor.prox

    res = {0: x.copy()}
    residual_history = {0: np.nan}
    gamma_history = {0: gamma}

    converged = False
    residual = float("inf")
    iterations = 0

    try:
        converged = monitor.check_initial(x)
        if converged:
            residual = None
        for k in range(1, (0 if converged else max_iter) + 1):
            gamma_used = gamma

            Bx = check_vector(B(x), x.shape, "B(x)")
            y = check_vector(prox(x - gamma * Bx, gamma), x.shape, "y")

            By = check_vector(B(y), x.shape, "B(y)")
            x_new = check_vector(
                (1 - theta) * x + theta * y + theta * gamma * (Bx - By),
                x.shape,
                "x_new"
            )

            residual = float(checked_norm(x_new - x, ord=2))
            residual_history[k] = residual

            numerator = float(checked_norm(x - y, ord=2))
            denominator = float(checked_norm(Bx - By, ord=2))

            if denominator > 0:
                gamma_new = min(gamma, mu * numerator / denominator)
            else:
                gamma_new = gamma

            if not np.isfinite(gamma_new) or gamma_new <= 0:
                raise ValueError("Cỡ bước gamma mới không hợp lệ.")

            x = x_new.copy()
            gamma = gamma_new
            iterations = k

            gamma_history[k] = gamma

            if k in iter_list:
                res[k] = x.copy()

            monitor.record(k, gamma_used, gamma, y, x=x, residual=residual)

            if monitor.should_stop(residual, tol):
                converged = True
                break

    except (ValueError, ArithmeticError, RuntimeError) as exc:
        monitor.fail(exc)
        converged = False
        residual = None

    monitor.finalize(x, residual)
    converged = monitor.convergence(converged)
    res[iterations] = x.copy()

    return {
        **monitor.finish(converged),
        "x": x.copy(),
        "iterations": iterations,
        "converged": converged,
        "residual": residual,
        "res": res,
        "residual_history": residual_history,
        "gamma_history": gamma_history
    }
