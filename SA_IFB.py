
import numpy as np
from common_libs import check_vector, checked_norm, validate_solver_inputs, SolverMonitor

def sa_ifb(
    x_minus1, x0, x1, B, prox, gamma,
    mu_step=0.5,
    tau=0.1,
    alpha_power=0.99,
    eta_power=1.1,
    summable_power=3.0,
    max_iter=10000,
    tol=1e-8,
    iter_list=(1, 10, 100, 1000, 10000), *, store_y=False, stopping=None):
    """
    SA-IFB: Self-Adaptive Two-Step Inertial Forward-Backward
    Theo Thuật toán 2.1 trong đồ án Nguyễn Thế Sơn.

    Giải bài toán:
        0 ∈ A(x) + B(x)

    Bước lặp:
        w_k = (1-alpha_k)*x_k
              + theta_k*(x_k-x_{k-1})
              + delta_k*(x_{k-1}-x_{k-2})

        y_k = prox(w_k-gamma_k*B(w_k), gamma_k)

        x_{k+1} = y_k-gamma_k*(B(y_k)-B(w_k))

    Cỡ bước:
        gamma_{k+1} = min(
            gamma_k + rho_k,
            (mu_step+xi_k)*||y_k-w_k||/||B(y_k)-B(w_k)||
        )

    Trả về dictionary tương thích với FBM, MFBSM, RFBSM.

    Metadata đo wall time bằng perf_counter, không phải CPU time.
    store_y=True lưu y_history; iter_list chọn iterate cần lưu.
    gamma_used_history[k] là bước đang dùng; gamma_next_history[k] là bước kế.
    res[0]=x1; vòng code k=1 sinh x2, y_history dùng chỉ số vòng code.
    stop_reason=step_tolerance chỉ xác nhận tiêu chuẩn dừng cũ.
    stopping=None giữ hành vi cũ. Truyền StoppingCriteria để chọn case 1/2/3;
    ngưỡng/dấu so sánh lấy từ cấu hình đó, không đổi tol mặc định API.
    Với tùy chọn mới, converged chỉ True khi stop_met và r_vi đạt ngưỡng.
    Lỗi số học/toán tử khi solve trả trạng thái computational_error; lỗi
    validation đầu vào vẫn raise. Chi tiết phần dư/bộ đếm ở stage_02.md.
    """
    validate_solver_inputs(max_iter, tol, store_y, gamma=gamma, mu_step=mu_step, tau=tau, alpha_power=alpha_power, eta_power=eta_power, summable_power=summable_power)


    x = check_vector(x1, None, "x1")
    shape = x.shape

    if not np.all(np.isfinite(x)):
        raise ValueError("x1 không hợp lệ.")

    x_prev = check_vector(x0, shape, "x0")
    x_prev2 = check_vector(x_minus1, shape, "x_minus1")

    if gamma <= 0 or not np.isfinite(gamma):
        raise ValueError("gamma phải dương và hữu hạn.")
    if not 0 < mu_step < 1:
        raise ValueError("mu_step phải thuộc (0,1).")
    if tau < 0 or not np.isfinite(tau):
        raise ValueError("tau phải không âm và hữu hạn.")
    if not (0 < alpha_power <= 1):
        raise ValueError("alpha_power phải thuộc (0,1].")
    if eta_power <= alpha_power:
        raise ValueError("eta_power phải lớn hơn alpha_power.")
    if summable_power <= 1:
        raise ValueError("summable_power phải lớn hơn 1.")
    if max_iter < 1 or tol <= 0:
        raise ValueError("max_iter hoặc tol không hợp lệ.")

    monitor = SolverMonitor(B, prox, x.shape, store_y, stopping=stopping)
    B, prox = monitor.B, monitor.prox

    res = {0: x.copy()}
    residual_history = {0: np.nan}
    gamma_history = {0: float(gamma)}

    converged = False
    residual = float("inf")
    iterations = 0

    try:
        converged = monitor.check_initial(x)
        if converged:
            residual = None
        for k in range(1, (0 if converged else max_iter) + 1):
            gamma_used = gamma

            # Các dãy tham số
            alpha_k = 1.0 / (k + 1)**alpha_power
            eta_k = 1.0 / (k + 1)**eta_power

            mu_k = 1.0 / (k + 1)**summable_power
            rho_k = 1.0 / (k + 1)**summable_power
            xi_k = 1.0 / (k + 1)**summable_power

            # Bước 1: Hai bước quán tính
            d1 = x - x_prev
            d2 = x_prev - x_prev2

            norm_d1 = checked_norm(d1)
            norm_d2 = checked_norm(d2)

            if norm_d1 > 0:
                theta_k = min(eta_k / norm_d1, tau)
            else:
                theta_k = tau

            if norm_d2 > 0:
                delta_k = max(-eta_k / norm_d2, -mu_k)
            else:
                delta_k = -mu_k

            w = (
                (1.0 - alpha_k) * x
                + theta_k * d1
                + delta_k * d2
            )

            # Bước 2: Forward-Backward
            Bw = check_vector(B(w), shape, "B(w)")
            y = check_vector(prox(w - gamma * Bw, gamma), shape, "y")

            # Bước 3: Hiệu chỉnh kiểu Tseng
            By = check_vector(B(y), shape, "B(y)")

            x_new = check_vector(
                y - gamma * (By - Bw),
                shape, "x_new"
            )

            residual = float(checked_norm(x_new - x))
            residual_history[k] = residual

            # Bước 4: Cập nhật cỡ bước tự thích nghi
            numerator = float(checked_norm(y - w))
            denominator = float(checked_norm(By - Bw))

            if denominator > 0:
                gamma_new = min(
                    gamma + rho_k,
                    (mu_step + xi_k) * numerator / denominator
                )
            else:
                gamma_new = gamma + rho_k

            if gamma_new <= 0 or not np.isfinite(gamma_new):
                raise ValueError("gamma mới không hợp lệ.")

            # Cập nhật ba điểm lặp
            x_prev2 = x_prev.copy()
            x_prev = x.copy()
            x = x_new.copy()
            gamma = float(gamma_new)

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
