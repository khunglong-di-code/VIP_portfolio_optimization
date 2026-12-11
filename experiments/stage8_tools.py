"""Công cụ thuần (không I/O) cho Giai đoạn 8C/8E: m/σ, bootstrap khối ghép cặp,
Jobson–Korkie–Memmel, Holm, chi phí giao dịch tự tài trợ.
"""
import numpy as np
from scipy.stats import norm

import portfolio_metrics as pm


def msr(r):
    """m/σ năm hóa theo Sơn: 12·mean / (√12·std ddof=1) = √12·mean/std (không trừ risk-free)."""
    r = np.asarray(r, float)
    return float(np.sqrt(12) * r.mean(axis=0) / r.std(axis=0, ddof=1)) if r.ndim == 1 else \
        np.sqrt(12) * r.mean(axis=-2) / r.std(axis=-2, ddof=1)


def circular_block_indices(n, block, n_boot, rng):
    """Chỉ số bootstrap khối tròn (Politis–Romano 1992), độ dài khối cố định."""
    n_blocks = int(np.ceil(n / block))
    starts = rng.integers(0, n, size=(n_boot, n_blocks))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]) % n
    return idx.reshape(n_boot, -1)[:, :n]


def paired_block_bootstrap(ra, rb, block, n_boot, seed, alpha=0.05):
    """H0: m/σ(a) = m/σ(b). Tái lấy mẫu CÙNG tháng cho a và b (giữ tương quan đồng thời).

    p-value hai phía theo phân phối bootstrap đã dịch tâm:
        p = (1 + #{|Δ* - Δ̂| >= |Δ̂|}) / (B + 1);
    CI 95% percentile của Δ*. Không phải phương pháp studentized HAC của Ledoit–Wolf (2008).
    """
    ra, rb = np.asarray(ra, float), np.asarray(rb, float)
    d_hat = msr(ra) - msr(rb)
    idx = circular_block_indices(len(ra), block, n_boot, np.random.default_rng(seed))
    A, Bm = ra[idx], rb[idx]
    d = np.sqrt(12) * (A.mean(1) / A.std(1, ddof=1) - Bm.mean(1) / Bm.std(1, ddof=1))
    p = (1 + np.sum(np.abs(d - d_hat) >= abs(d_hat))) / (n_boot + 1)
    lo, hi = np.quantile(d, [alpha / 2, 1 - alpha / 2])
    return dict(diff=float(d_hat), p_value=float(p), ci_low=float(lo), ci_high=float(hi), boot_sd=float(d.std(ddof=1)))


def jobson_korkie_memmel(ra, rb):
    """JK (1981) với hiệu chỉnh Memmel (2003), giả thiết i.i.d. chuẩn, trên m/σ THÁNG:
        V = [2(1-ρ) + ½(SR_a² + SR_b² - 2 SR_a SR_b ρ²)] / T,  z = (SR_a - SR_b)/√V."""
    ra, rb = np.asarray(ra, float), np.asarray(rb, float)
    T = len(ra)
    sa, sb = ra.mean() / ra.std(ddof=1), rb.mean() / rb.std(ddof=1)
    rho = np.corrcoef(ra, rb)[0, 1]
    V = (2 * (1 - rho) + 0.5 * (sa ** 2 + sb ** 2 - 2 * sa * sb * rho ** 2)) / T
    z = (sa - sb) / np.sqrt(V)
    return dict(z=float(z), p_value=float(2 * norm.sf(abs(z))), corr=float(rho))


def holm(pvals):
    """Hiệu chỉnh Holm–Bonferroni (kiểm soát FWER); trả p đã hiệu chỉnh cùng thứ tự."""
    p = np.asarray(pvals, float)
    m = len(p)
    order = np.argsort(p)
    adj = np.empty(m)
    run = 0.0
    for i, j in enumerate(order):
        run = max(run, (m - i) * p[j])
        adj[j] = min(1.0, run)
    return adj


def net_returns(targets, R, cost):
    """Hạch toán tự tài trợ, tái cân bằng hàng tháng về tỷ trọng mục tiêu.

    Tháng t (t>=1): w_pre = tỷ trọng trôi từ tháng t-1; τ_t = ||x_t - w_pre||_1 (mua + bán, L1 đầy đủ);
    chi phí trừ vào tài sản trước khi đầu tư: W_t = W_{t-1}(1 - c·τ_t)(1 + x_t·r_t);
    r_net_t = (1 - c·τ_t)(1 + r_gross_t) - 1. Tháng đầu không tính phí (như GĐ5–7).
    Xấp xỉ: τ tính trên tài sản trước phí (bỏ qua việc phí làm giảm quy mô giao dịch, sai số bậc c·τ·c·τ).
    """
    R = np.asarray(R, float)
    gross = np.array([float(x @ r) for x, r in zip(targets, R)])
    tau = np.zeros(len(R))
    for t in range(1, len(R)):
        tau[t] = float(np.abs(targets[t] - pm.drifted_weights(targets[t - 1], R[t - 1])).sum())
    net = (1 - cost * tau) * (1 + gross) - 1
    return net, tau
