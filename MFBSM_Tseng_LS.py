import numpy as np
from common_libs import check_vector, checked_norm, validate_solver_inputs, SolverMonitor


def mfbm_tseng_linesearch(
    x0, B, prox, gamma, max_iter=10000, tol=1e-8,
    iter_list=(1, 10, 100, 1000, 10000), mu=0.9,
    beta=0.5, max_backtracks=60, *, store_y=False, stopping=None
):
    """Tseng Forward--Backward--Forward với backtracking Armijo--Goldstein.

    Giải 0 in A(x) + B(x), trong đó prox(z, step)=J_(step*A)(z).
    Mỗi vòng k thử step=gamma*beta**j, j=0,1,... và chọn j nhỏ nhất
    thỏa step*||B(x)-B(y)|| <= mu*||x-y||,
    y=prox(x-step*B(x), step).

    gamma: cỡ bước thử ban đầu sigma (được reset mỗi vòng), KHÔNG phải
           cỡ bước cố định của thuật toán Tseng không line search.
    mu, beta thuộc (0,1). max_backtracks giới hạn số lần giảm.
    Điều kiện dừng: ||x_(k+1)-x_k|| <= tol, giống các file hiện có.

    Metadata đo wall time bằng perf_counter, không phải CPU time.
    store_y=True lưu y_history; iter_list chọn iterate cần lưu.
    gamma_used_history[k] là bước nhận; gamma_next_history[k] là sigma đầu vào.
    Mỗi vòng reset bước thử; gamma_history cũ vẫn lưu bước nhận.
    stop_reason=step_tolerance chỉ xác nhận tiêu chuẩn dừng cũ.
    stopping=None giữ hành vi cũ. Truyền StoppingCriteria để chọn case 1/2/3;
    ngưỡng/dấu so sánh lấy từ cấu hình đó, không đổi tol mặc định API.
    Với tùy chọn mới, converged chỉ True khi stop_met và r_vi đạt ngưỡng.
    Lỗi số học/toán tử khi solve trả trạng thái computational_error; lỗi
    validation đầu vào vẫn raise. Chi tiết phần dư/bộ đếm ở stage_02.md.
    """
    validate_solver_inputs(max_iter, tol, store_y, gamma=gamma, mu=mu, beta=beta)
    x = check_vector(x0, None, "x0")

    if not (np.isfinite(gamma) and gamma > 0):
        raise ValueError("gamma phải là số dương hữu hạn.")
    if not (np.isfinite(mu) and 0 < mu < 1):
        raise ValueError("mu phải thuộc (0,1).")
    if not (np.isfinite(beta) and 0 < beta < 1):
        raise ValueError("beta phải thuộc (0,1).")
    if isinstance(max_backtracks, (bool, np.bool_)) or not isinstance(max_backtracks, (int, np.integer)) or max_backtracks < 0:
        raise ValueError("max_backtracks phải là số nguyên không âm.")

    save_at = set(iter_list)
    monitor = SolverMonitor(B, prox, x.shape, store_y, stopping=stopping)
    B, prox = monitor.B, monitor.prox

    res = {0: x.copy()}
    residual_history = {0: np.nan}
    gamma_history = {0: float(gamma)}  # Giá trị thử sigma, chưa phải bước đã nhận
    backtrack_history = {}
    converged = False
    residual = float("inf")
    iterations = 0

    try:
        converged = monitor.check_initial(x)
        if converged:
            residual = None
        for k in range(1, (0 if converged else max_iter) + 1):
            Bx = check_vector(B(x), x.shape, "B(x)")
            accepted = False
            gamma_k = float(gamma)  # reset về sigma ở MỖI vòng

            for j in range(max_backtracks + 1):
                y = check_vector(
                    prox(x - gamma_k * Bx, gamma_k), x.shape, "y"
                )
                By = check_vector(B(y), x.shape, "B(y)")

                lhs = gamma_k * float(checked_norm(Bx - By))
                rhs = mu * float(checked_norm(x - y))
                if not (np.isfinite(lhs) and np.isfinite(rhs)):
                    raise ValueError("Điều kiện line search không hữu hạn.")
                if lhs <= rhs:
                    accepted = True
                    break
                gamma_k *= beta
                if not (np.isfinite(gamma_k) and gamma_k > 0):
                    break

            if not accepted:
                raise RuntimeError(
                    f"Line search thất bại ở vòng {k} sau "
                    f"{max_backtracks + 1} lần thử."
                )

            x_new = check_vector(
                y + gamma_k * (Bx - By), x.shape, "x_new"
            )
            residual = float(checked_norm(x_new - x))
            residual_history[k] = residual
            gamma_history[k] = gamma_k
            backtrack_history[k] = j

            x = x_new.copy()
            iterations = k
            if k in save_at:
                res[k] = x.copy()
            monitor.record(k, gamma_k, gamma, y, x=x, residual=residual)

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
        "gamma_history": gamma_history,
        "backtrack_history": backtrack_history,
        "total_backtracks": sum(backtrack_history.values()),
        "prox_calls": iterations + sum(backtrack_history.values()),
    }
