"""Chỉ tiêu tài chính ngoài mẫu (lợi suất tháng dạng decimal).

Quy ước lợi suất: returns_oos = R_test @ x, tức **tái cân bằng hàng tháng** về
cùng tỷ trọng mục tiêu x trong 12 tháng test (không phải buy-and-hold).

Hai loại turnover, KHÔNG tương đương:
  * target_turnover: ||x_w - x_(w-1)||_1 giữa trọng số mục tiêu của hai cửa sổ
    liên tiếp (chỉ thay đổi mục tiêu, bỏ qua trôi giá).
  * trading_turnover: tổng ||x_target(t) - x_drift(t)||_1 qua các tháng, với
    x_drift(t) là tỷ trọng sau khi giá biến động trong tháng t-1 kể từ lần tái
    cân bằng trước; tính cả tái cân bằng hàng tháng trong cửa sổ và lúc đổi cửa sổ.
Cả hai dùng chuẩn L1 đầy đủ (không chia 2). Tháng đầu tiên (mua từ tiền mặt)
không tính. Chưa áp dụng chi phí giao dịch.
"""
import numpy as np

ACTIVE_THRESHOLD = 1e-5  # ngưỡng công bố cho "tỷ trọng khác 0"


def oos_returns(R_test, x):
    return np.asarray(R_test, dtype=float) @ np.asarray(x, dtype=float)


def drifted_weights(x, r):
    """Tỷ trọng sau một tháng không giao dịch: x_i(1+r_i)/(1+x@r)."""
    gross = 1.0 + float(x @ r)
    if gross <= 0:
        raise ValueError("Danh mục mất toàn bộ giá trị; không xác định tỷ trọng trôi.")
    return x * (1.0 + r) / gross


def turnover(targets, returns_by_month):
    """targets: danh sách vector mục tiêu theo từng tháng (đã trải 12 tháng/cửa sổ),
    returns_by_month: ma trận lợi suất tài sản cùng thứ tự tháng."""
    targets = [np.asarray(t, dtype=float) for t in targets]
    R = np.asarray(returns_by_month, dtype=float)
    trading, target_changes = [], []
    for t in range(1, len(targets)):
        drift = drifted_weights(targets[t - 1], R[t - 1])
        trading.append(float(np.abs(targets[t] - drift).sum()))
        change = float(np.abs(targets[t] - targets[t - 1]).sum())
        if change > 0:
            target_changes.append(change)
    return dict(trading_turnover_total=float(np.sum(trading)) if trading else 0.0,
                trading_turnover_mean_monthly=float(np.mean(trading)) if trading else None,
                target_turnover_total=float(np.sum(target_changes)) if target_changes else 0.0,
                n_target_changes=len(target_changes))


def herfindahl(x):
    x = np.asarray(x, dtype=float)
    return float(np.sum(x ** 2))


def n_active(x, threshold=ACTIVE_THRESHOLD):
    return int(np.sum(np.abs(np.asarray(x)) > threshold))


def performance(monthly_returns):
    r = np.asarray(monthly_returns, dtype=float)
    if r.size < 2:
        raise ValueError("Cần ít nhất 2 tháng.")
    mean_m = float(r.mean())
    std_m = float(r.std(ddof=1))
    ann_ret = 12.0 * mean_m
    ann_vol = float(np.sqrt(12.0) * std_m)
    return dict(n_months=int(r.size), mean_monthly=mean_m, annual_return=ann_ret, annual_volatility=ann_vol,
                sharpe_m_over_sigma=ann_ret / ann_vol if ann_vol > 0 else None,  # Sơn: m/σ, không trừ risk-free
                final_wealth=float(np.prod(1.0 + r)))


def wealth_path(monthly_returns):
    return np.cumprod(1.0 + np.asarray(monthly_returns, dtype=float))


def portfolio_summary(weights_by_window, R_tests):
    """Gộp các cửa sổ liên tiếp: lợi suất, chỉ tiêu, turnover, active, HHI."""
    rets = np.concatenate([oos_returns(R, x) for x, R in zip(weights_by_window, R_tests)])
    targets = [x for x, R in zip(weights_by_window, R_tests) for _ in range(len(R))]
    out = performance(rets)
    out.update(turnover(targets, np.vstack(R_tests)))
    out["mean_n_active"] = float(np.mean([n_active(x) for x in weights_by_window]))
    out["mean_herfindahl"] = float(np.mean([herfindahl(x) for x in weights_by_window]))
    return out, rets
