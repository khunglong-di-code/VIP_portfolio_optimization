"""Kiểm định Ledoit & Wolf (2008), "Robust performance hypothesis testing with the Sharpe ratio",
J. Empirical Finance 15(5), 850–859 (bản working paper IEW No. 320 trong reference/): phương pháp
Boot-TS (mục 3.2.2) — bootstrap khối tròn STUDENTIZED, Ψ̂ của dữ liệu gốc bằng kernel QS tiền làm
trắng (Andrews–Monahan 1992), cỡ khối chọn bằng Algorithm 3.1, p-value (9), CI đối xứng (7).

Ký hiệu theo bài báo: v = (μ_i, μ_n, γ_i, γ_n), γ = moment bậc hai không quy tâm,
f(a,b,c,d) = a/√(c−a²) − b/√(d−b²)  (2),  s(Δ̂) = √(∇f'Ψ̂∇f / T)  (5).
Khác bài báo: dùng lợi suất thô (không có R_f trong dữ liệu), nhất quán với m/σ của Sơn.
"""
import numpy as np

from experiments.stage8_tools import circular_block_indices


def f_sr(v):
    a, b, c, d = v[..., 0], v[..., 1], v[..., 2], v[..., 3]
    return a / np.sqrt(c - a * a) - b / np.sqrt(d - b * b)


def grad_f(v):
    a, b, c, d = v[..., 0], v[..., 1], v[..., 2], v[..., 3]
    return np.stack([c / (c - a * a) ** 1.5, -d / (d - b * b) ** 1.5,
                     -0.5 * a / (c - a * a) ** 1.5, 0.5 * b / (d - b * b) ** 1.5], axis=-1)


def moments(ri, rn):
    return np.stack([ri.mean(-1), rn.mean(-1), (ri * ri).mean(-1), (rn * rn).mean(-1)], axis=-1)


def _y(ri, rn, v):
    return np.stack([ri - v[0], rn - v[1], ri * ri - v[2], rn * rn - v[3]], axis=-1)


def qs_kernel(x):
    x = np.asarray(x, float)
    out = np.ones_like(x)
    nz = x != 0
    z = 6 * np.pi * x[nz] / 5
    out[nz] = 25 / (12 * np.pi ** 2 * x[nz] ** 2) * (np.sin(z) / z - np.cos(z))
    return out


def psi_prewhitened_qs(y, max_sv=0.97):
    """Ψ̂ = T/(T−4)·(I−Â)⁻¹ Σ̂_e (I−Â)⁻¹ᵀ; Â: VAR(1) OLS trên ŷ (giá trị kỳ dị bị chặn ở 0.97, Andrews–
    Monahan 1992); Σ̂_e: kernel QS với băng thông tự động Andrews (1991), xấp xỉ AR(1) từng cột, trọng số 1."""
    T, k = y.shape
    Y, X = y[1:], y[:-1]
    A = np.linalg.lstsq(X, Y, rcond=None)[0].T          # y_t ≈ A y_{t−1}
    U, sv, Vt = np.linalg.svd(A)
    if sv.max() > max_sv:
        A = U @ np.diag(np.minimum(sv, max_sv)) @ Vt
    e = Y - X @ A.T
    n = len(e)
    num = den = 0.0
    for j in range(k):
        x0, x1 = e[:-1, j], e[1:, j]
        rho = float(x0 @ x1 / (x0 @ x0))
        s2 = float(np.mean((x1 - rho * x0) ** 2))
        num += 4 * rho ** 2 * s2 ** 2 / (1 - rho) ** 8
        den += s2 ** 2 / (1 - rho) ** 4
    alpha2 = num / den
    S = 1.3221 * (alpha2 * n) ** 0.2
    lags = np.arange(1, n)
    w = qs_kernel(lags / S) if S > 0 else np.zeros_like(lags, dtype=float)
    sig = e.T @ e / n
    for j, wj in zip(lags, w):
        G = e[j:].T @ e[:-j] / n
        sig += wj * (G + G.T)
    B = np.linalg.inv(np.eye(k) - A)
    return T / (T - 4) * B @ sig @ B.T, dict(bandwidth=float(S), var_sv_max=float(sv.max()))


def se_hac(ri, rn):
    v = moments(ri, rn)
    psi, info = psi_prewhitened_qs(_y(ri, rn, v))
    g = grad_f(v)
    return float(np.sqrt(g @ psi @ g / len(ri))), v, info


def boot_stats(ri, rn, b, M, rng):
    """Δ̂* và s(Δ̂*) cho M mẫu bootstrap khối tròn cỡ b (Ψ̂* từ tổng khối, công thức sau (8))."""
    T = len(ri)
    idx = circular_block_indices(T, b, M, rng)
    a, c = ri[idx], rn[idx]
    v = moments(a, c)                                   # (M,4)
    l = T // b
    with np.errstate(divide="ignore", invalid="ignore"):
        g = grad_f(v)
        # g' Ψ* g = trung bình (ζ_j' g)². Tính trực tiếp để tránh triệt tiêu
        # khi hai chuỗi gần trùng nhau.
        score = ((a - v[:, :1]) * g[:, :1] + (c - v[:, 1:2]) * g[:, 1:2]
                 + (a * a - v[:, 2:3]) * g[:, 2:3] + (c * c - v[:, 3:4]) * g[:, 3:4])
        block_scores = score[:, :l * b].reshape(M, l, b).sum(2)
        s = np.sqrt(np.mean(block_scores ** 2, axis=1) / (b * T))
        return f_sr(v), s


def studentized_ci_quantile(ri, rn, d_hat, b, M, rng, alpha=0.05):
    dstar, sstar = boot_stats(ri, rn, b, M, rng)
    ok = np.isfinite(dstar) & np.isfinite(sstar) & (sstar > 0)
    dt = np.abs(dstar[ok] - d_hat) / sstar[ok]
    dt = dt[np.isfinite(dt)]
    return np.quantile(dt, 1 - alpha) if dt.size else np.nan, dt, M - dt.size


def _stationary_bootstrap(n, length, mean_block, rng):
    out = np.empty(length, int)
    p = 1.0 / mean_block
    out[0] = rng.integers(n)
    for t in range(1, length):
        out[t] = rng.integers(n) if rng.random() < p else (out[t - 1] + 1) % n
    return out


def choose_block_size(ri, rn, blocks=(1, 2, 4, 6, 8, 10), K=1000, M=499, alpha=0.05, rng=None,
                      mean_block=5, burn=100):
    """Algorithm 3.1: VAR(1) có hệ số chặn + stationary bootstrap phần dư (khối TB 5) → K chuỗi giả;
    với mỗi b, CI studentized mức 1−α chứa tham số giả Δ̂ hay không; chọn b cực tiểu |ĝ(b)−(1−α)|
    (hòa: b nhỏ hơn)."""
    T = len(ri)
    X = np.column_stack([ri, rn])
    Z = np.column_stack([np.ones(T - 1), X[:-1]])
    coef = np.linalg.lstsq(Z, X[1:], rcond=None)[0]     # (3,2)
    eta = X[1:] - Z @ coef
    d_pseudo = float(f_sr(moments(ri, rn)))
    cover = {b: 0 for b in blocks}
    for _ in range(K):
        e = eta[_stationary_bootstrap(len(eta), T + burn, mean_block, rng)]
        x = np.empty((T + burn, 2))
        x[0] = X[rng.integers(T)]
        for t in range(1, T + burn):
            x[t] = coef[0] + x[t - 1] @ coef[1:] + e[t]
        xi, xn = x[burn:, 0], x[burn:, 1]
        se, v, _ = se_hac(xi, xn)
        dh = float(f_sr(v))
        for b in blocks:
            q, _, _ = studentized_ci_quantile(xi, xn, dh, b, M, rng, alpha)
            cover[b] += (dh - q * se <= d_pseudo <= dh + q * se)
    g = {b: cover[b] / K for b in blocks}
    best = min(blocks, key=lambda b: (abs(cover[b] - (1 - alpha) * K), b))
    return best, g


def lw_test(ri, rn, *, blocks=(1, 2, 4, 6, 8, 10), K=1000, M_calib=499, M=4999, alpha=0.05, seed=20261211,
            identical_tol=1e-12, max_degenerate_frac=0.01):
    """Kiểm định H0: SR_i = SR_n (Boot-TS). Trả về Δ̂ (tháng và năm hóa √12), s(Δ̂) HAC, cỡ khối, p (9), CI (7).
    Suy biến: hai chuỗi trùng (max|ri−rn| ≤ tol) hoặc s(Δ̂)=0 → status='identical', p=None."""
    ri, rn = np.asarray(ri, float), np.asarray(rn, float)
    if ri.ndim != 1 or ri.shape != rn.shape or len(ri) <= 4:
        raise ValueError("Cần hai chuỗi một chiều ghép cặp với ít nhất 5 tháng.")
    if not (np.isfinite(ri).all() and np.isfinite(rn).all()):
        raise ValueError("Lợi suất phải hữu hạn.")
    base = dict(T=len(ri), max_abs_diff=float(np.abs(ri - rn).max()))
    if base["max_abs_diff"] <= identical_tol:
        return dict(base, status="identical", p_value=None)
    if np.ptp(ri) == 0 or np.ptp(rn) == 0:
        return dict(base, status="zero_volatility", p_value=None)
    se, v, info = se_hac(ri, rn)
    d_hat = float(f_sr(v))
    if not np.isfinite(se) or se <= 0:
        status = "identical" if se == 0 and d_hat == 0 else "undefined_standard_error"
        return dict(base, status=status, p_value=None)
    rng = np.random.default_rng(seed)
    b, g = choose_block_size(ri, rn, blocks, K, M_calib, alpha, rng)
    q, dt, n_deg = studentized_ci_quantile(ri, rn, d_hat, b, M, rng, alpha)
    if n_deg > max_degenerate_frac * M:
        return dict(base, status="degenerate_bootstrap", p_value=None, block=int(b), coverage=g,
                    M=int(len(dt)), n_degenerate=n_deg)
    d = abs(d_hat) / se
    p = (np.sum(dt >= d) + 1) / (len(dt) + 1)           # (9)
    return dict(base, status="ok", delta_monthly=d_hat, delta_annual=float(np.sqrt(12) * d_hat), se=se,
                stat=float(d), block=int(b), coverage=g, p_value=float(p), M=int(len(dt)), n_degenerate=n_deg,
                ci_low_annual=float(np.sqrt(12) * (d_hat - q * se)), ci_high_annual=float(np.sqrt(12) * (d_hat + q * se)),
                **{f"hac_{k}": val for k, val in info.items()})
