"""Chỉ tiêu tài chính đợt NEW (D2 buy-and-hold, D9 turnover/utility)."""
import numpy as np


def buy_and_hold_returns(R_test, x):
    """Lợi suất tháng khi mua x cuối tháng 6 rồi giữ 12 tháng, trọng số trôi theo giá.

    r_m = w_m · R_m;  w_{m+1} = w_m ∘ (1 + R_m) / (1 + r_m). Không tái cân bằng trong năm.
    """
    R_test = np.asarray(R_test, float)
    w = np.asarray(x, float).copy()
    out = np.empty(R_test.shape[0])
    for m, r in enumerate(R_test):
        out[m] = float(w @ r)
        growth = 1.0 + out[m]
        if not np.isfinite(growth) or growth <= 0:
            raise ValueError("Giá trị danh mục không dương; buy-and-hold không xác định.")
        w = w * (1.0 + r) / growth
    return out


def performance(r):
    """m = 12 r̄, σ = √12 s(ddof=1), S = m/σ (không trừ lãi suất phi rủi ro)."""
    r = np.asarray(r, float)
    m = 12.0 * r.mean()
    if r.size < 2:
        s = float("nan")
    elif np.all(r == r[0]):
        s = 0.0  # chuỗi hằng: σ đúng bằng 0 (std số học có thể cho ~1e-18)
    else:
        s = float(np.sqrt(12.0) * r.std(ddof=1))
    return dict(n_months=int(r.size), m=float(m), sigma=s, sharpe=float(m / s) if s > 0 else None)


def n_active(x, threshold):
    return int(np.sum(np.abs(np.asarray(x)) > threshold))


def target_turnover(x_next, x_prev):
    """TO = ½‖x_{t+1} − x_t‖₁ trên cùng chỉ số tài sản đầy đủ (tài sản bị loại có trọng số 0)."""
    return 0.5 * float(np.abs(np.asarray(x_next) - np.asarray(x_prev)).sum())


def period_utility(r, gamma_risk=2.0):
    """U = m − (γ/2) σ² với m, σ năm hóa (thập phân) từ chuỗi tháng của giai đoạn."""
    p = performance(r)
    return p["m"] - 0.5 * gamma_risk * p["sigma"] ** 2


def period_utility_net(r, turnovers, fee, years, gamma_risk=2.0):
    """m_net = m − fee·ΣTO/years, σ không đổi (D9)."""
    p = performance(r)
    m_net = p["m"] - fee * float(np.sum(turnovers)) / years
    return m_net - 0.5 * gamma_risk * p["sigma"] ** 2
