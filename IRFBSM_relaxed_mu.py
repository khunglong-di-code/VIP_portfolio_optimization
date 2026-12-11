
import numpy as np
from common_libs import check_vector, checked_norm, validate_solver_inputs, SolverMonitor


def irfbsm_relaxed_mu(
    x_minus1, x0, B, prox, gamma, theta, mu, alpha,
    c=0.5, p=2.0,
    max_iter=10000, tol=1e-8,
    iter_list=(1, 10, 100, 1000, 10000), *, store_y=False, stopping=None):
    """
    INERTIAL RELAXED FORWARD-BACKWARD SPLITTING METHOD
    WITH RELAXED MU (IRFBSM_relaxed_mu)

    Bài toán:
        0 ∈ A(x) + B(x)

    Công thức lặp:
        w^k = x^k + alpha*(x^k - x^(k-1))

        y^k = J_(gamma_k*A)(w^k - gamma_k*B(w^k))

        x^(k+1) = (1-theta)*w^k + theta*y^k
                  + theta*gamma_k*(B(w^k)-B(y^k))

    Dãy tham số nới lỏng:
        mu_k = c / (k+1)^p

        c >= 0, p > 1

    Cập nhật cỡ bước:
        gamma_(k+1) = min(
            gamma_k,
            (mu + mu_k)*||w^k-y^k||
                        / ||B(w^k)-B(y^k)||
        )

        Nếu mẫu số bằng 0, giữ nguyên gamma_k.

    Residual tại vòng k:
        r_k = ||x^k - x^(k-1)||_2

    Tiêu chuẩn dừng:
        residual <= tol

    Input:
        x_minus1  : nghiệm khởi tạo x^(-1)
        x0        : nghiệm khởi tạo x^0
        B         : toán tử đơn trị
        prox      : toán tử giải
        gamma     : cỡ bước khởi tạo
        theta     : tham số nới lỏng
        mu        : tham số cập nhật cỡ bước
        alpha     : tham số quán tính
        c         : hệ số nới lỏng mu
        p         : tốc độ suy giảm của mu_k
        max_iter  : số vòng lặp tối đa
        tol       : sai số cho phép
        iter_list : các vòng lặp cần lưu nghiệm

    Output:
        dict gồm nghiệm, số vòng lặp, residual,
        lịch sử nghiệm, cỡ bước và tham số mu.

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
    validate_solver_inputs(max_iter, tol, store_y, gamma=gamma, theta=theta, mu=mu, alpha=alpha, c=c, p=p)

    # ==========================================
    # 1. Khởi tạo
    # ==========================================

    x = check_vector(x0, None, "x0")

    x_prev = check_vector(
        x_minus1, x.shape, "x_minus1"
    ).copy()

    # ==========================================
    # 2. Kiểm tra tham số
    # ==========================================

    if not np.isfinite(gamma) or gamma <= 0:
        raise ValueError("gamma phải là số dương hữu hạn.")

    if not np.isfinite(theta) or not (0 < theta <= 1):
        raise ValueError("theta phải thuộc (0, 1].")

    if not np.isfinite(mu) or not (0 < mu < 1):
        raise ValueError("mu phải thuộc (0, 1).")

    if not np.isfinite(alpha) or not (0 <= alpha < 1):
        raise ValueError("alpha phải thuộc [0, 1).")

    if not np.isfinite(c) or c < 0:
        raise ValueError("c phải là số không âm hữu hạn.")

    if not np.isfinite(p) or p <= 1:
        raise ValueError("p phải lớn hơn 1.")

    # Kiểm tra điều kiện tham số IRFBSM gốc
    condition = (
        theta * (1 - mu**2)
        / (2 - theta + mu * theta)**2
        + (1 - theta) / theta
    )

    inertial_bound = (
        alpha * (1 + alpha) / (1 - alpha)**2
    )

    if condition <= inertial_bound:
        raise ValueError(
            "Các tham số alpha, theta, mu "
            "không thỏa điều kiện IRFBSM gốc."
        )

    # ==========================================
    # 3. Khởi tạo lịch sử
    # ==========================================

    monitor = SolverMonitor(B, prox, x.shape, store_y, stopping=stopping)
    B, prox = monitor.B, monitor.prox

    res = {0: x.copy()}
    residual_history = {0: np.nan}
    gamma_history = {0: gamma}

    mu_history = {}
    mu_k_history = {}

    converged = False
    residual = float("inf")
    iterations = 0

    # ==========================================
    # 4. Vòng lặp chính
    # ==========================================

    try:
        converged = monitor.check_initial(x)
        if converged:
            residual = None
        for k in range(1, (0 if converged else max_iter) + 1):
            gamma_used = gamma

            # Bước 1: Quán tính
            w = check_vector(
                x + alpha * (x - x_prev),
                x.shape,
                "w"
            )

            # Bước 2: Forward-Backward
            Bw = check_vector(B(w), x.shape, "B(w)")

            y = check_vector(
                prox(w - gamma * Bw, gamma),
                x.shape,
                "y"
            )

            # Bước 3: Relaxed Forward-Backward
            By = check_vector(B(y), x.shape, "B(y)")

            x_new = check_vector(
                (1 - theta) * w
                + theta * y
                + theta * gamma * (Bw - By),
                x.shape,
                "x_new"
            )

            # Bước 4: Tính residual
            residual = float(
                checked_norm(x_new - x, ord=2)
            )

            residual_history[k] = residual

            # Bước 5: Tính tham số nới lỏng mu_k
            mu_k = c / (k + 1)**p
            mu_effective = mu + mu_k
            if not (np.isfinite(mu_k) and np.isfinite(mu_effective)):
                raise ValueError("Tham số nới lỏng không hữu hạn.")

            mu_k_history[k] = mu_k
            mu_history[k] = mu_effective

            # Bước 6: Cập nhật cỡ bước
            numerator = float(
                checked_norm(w - y, ord=2)
            )

            denominator = float(
                checked_norm(Bw - By, ord=2)
            )

            if denominator > 0:
                gamma_new = min(
                    gamma,
                    mu_effective * numerator / denominator
                )
            else:
                gamma_new = gamma

            if not np.isfinite(gamma_new) or gamma_new <= 0:
                raise ValueError(
                    "Cỡ bước gamma mới không hợp lệ."
                )

            # Bước 7: Cập nhật nghiệm
            x_prev = x.copy()
            x = x_new.copy()
            gamma = gamma_new
            iterations = k

            gamma_history[k] = gamma

            # Lưu nghiệm tại các vòng lặp yêu cầu
            if k in iter_list:
                res[k] = x.copy()

            # Bước 8: Kiểm tra điều kiện dừng
            monitor.record(k, gamma_used, gamma, y, x=x, residual=residual)

            if monitor.should_stop(residual, tol):
                converged = True
                break

        # ==========================================
        # 5. Trả về kết quả
        # ==========================================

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
        "gamma_history": gamma_history,
        "mu_history": mu_history,
        "mu_k_history": mu_k_history
    }
