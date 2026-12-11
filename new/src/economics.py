"""GĐ3: vòng quay danh mục, chi phí giao dịch và độ thỏa dụng (D2, D9, chỉ dẫn GĐ3).

Đơn vị nội bộ: thập phân. Turnover chính = giao dịch thực tế sau trôi giá; turnover mục tiêu
(3.1) của Sơn chỉ để đối chiếu.
"""
import numpy as np
import pandas as pd

from new.src import metrics as mt


def drifted_end_weights(R_test, x):
    """Tỷ trọng cuối kỳ sau 12 tháng buy-and-hold: x ∘ ∏(1+R) / Σ x ∘ ∏(1+R)."""
    growth = np.prod(1.0 + np.asarray(R_test, float), axis=0)
    v = np.asarray(x, float) * growth
    total = v.sum()
    if not np.isfinite(total) or total <= 0:
        raise ValueError("Giá trị danh mục cuối kỳ không dương.")
    return v / total


def turnover_series(targets, drifted):
    """targets[t], drifted[t]: Series trên toàn bộ chỉ số tài sản, t = 0..n-1 (cửa sổ W01..).

    Trả về DataFrame: rebalance t=0 là mua ban đầu (½‖x_1‖₁); t≥1 là tái cân bằng đầu cửa sổ t+1.
    """
    rows = [dict(k=0, window_id=targets.index[0], kind="initial",
                 to_trading=0.5 * float(np.abs(targets.iloc[0]).sum()),
                 to_target=0.5 * float(np.abs(targets.iloc[0]).sum()))]
    for t in range(1, len(targets)):
        rows.append(dict(k=t, window_id=targets.index[t], kind="rebalance",
                         to_trading=mt.target_turnover(targets.iloc[t], drifted.iloc[t - 1]),
                         to_target=mt.target_turnover(targets.iloc[t], targets.iloc[t - 1])))
    return pd.DataFrame(rows)


def period_economics(r_monthly, dates, window_of_month, to_by_window, periods, fee, gamma_risk):
    """Theo từng giai đoạn: m, σ, m_net, U gross/net. Toàn kỳ: m, σ trên 360 tháng; U = TB 6 giai đoạn.

    to_by_window: Series turnover giao dịch gán cho cửa sổ bắt đầu sau giao dịch.
    """
    r = pd.Series(np.asarray(r_monthly, float), index=list(dates))
    win = pd.Series(list(window_of_month), index=list(dates))
    out = []
    for a, b in periods[:-1]:
        sel = (r.index >= a) & (r.index <= b)
        x = r[sel].values
        years = len(x) / 12.0
        wins = sorted(set(win[sel]), key=lambda w: int(w[1:]))
        to_sum = float(to_by_window.reindex(wins).fillna(0.0).sum())
        p = mt.performance(x)
        m_net = p["m"] - fee * to_sum / years
        out.append(dict(period=f"{a}..{b}", months=len(x), m=p["m"], sigma=p["sigma"], sharpe=p["sharpe"],
                        to_sum=to_sum, m_net=m_net, sharpe_net=m_net / p["sigma"],
                        U_gross=p["m"] - 0.5 * gamma_risk * p["sigma"] ** 2,
                        U_net=m_net - 0.5 * gamma_risk * p["sigma"] ** 2))
    df = pd.DataFrame(out)
    a, b = periods[-1]
    x = r[(r.index >= a) & (r.index <= b)].values
    p = mt.performance(x)
    to_all = float(to_by_window.sum())
    m_net = p["m"] - fee * to_all / (len(x) / 12.0)
    full = dict(period=f"{a}..{b}", months=len(x), m=p["m"], sigma=p["sigma"], sharpe=p["sharpe"], to_sum=to_all,
                m_net=m_net, sharpe_net=m_net / p["sigma"],
                U_gross=float(df.U_gross.mean()), U_net=float(df.U_net.mean()))
    return pd.concat([df, pd.DataFrame([full])], ignore_index=True)


def utility_gain(u, u_naive):
    """100(U−U_N)/U_N nếu U_N>0; ngược lại trả None và chênh lệch tuyệt đối riêng."""
    return (100.0 * (u - u_naive) / u_naive) if u_naive > 0 else None
