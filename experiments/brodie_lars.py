"""Brodie's Alg. (B2): LARS/homotopy có ràng buộc tuyến tính của Brodie et al. (2009, Phụ lục),
giai đoạn ε (các hệ (11)–(16)), dừng tại điểm gãy khả thi đầu tiên w̃(τ₀) = danh mục w_pos.

Bài toán Brodie (2)–(4): min ||y - R w||² + τ||w||₁  s.t. A w = a, A = [1ᵀ; μ̂ᵀ], a = [1; ρ],
KHÔNG áp đặt w ≥ 0. Do 1ᵀw = 1, ||w||₁ = 2Σ_{w_i<0}|w_i| + 1 (Brodie (5)) là phạt chính xác cho
w ≥ 0, nên với mọi τ ≥ τ₀ nghiệm trùng nghiệm của mô hình không bán khống (1.9). Brodie (Phụ lục):
"w̃(τ > τ₀) = w̃(τ₀)", đạt được khi τ_ε = 0 ở bậc 0. Không dùng bộ giải QP trong thuật toán.

Giai đoạn ε: homotopy LARS cho ||A w - a||² + ε||R w - y||² + τ_ε||w||₁ xuất phát từ w = 0, mọi đại
lượng được biểu diễn đến bậc 1 theo ε: q = q⁰ + ε q¹ và so sánh theo thứ tự từ điển.
Tương quan c = Aᵀ(a - A w) + ε Rᵀ(y - R w); trên tập active J: c_J = h s_J với h = τ_ε/2.
Hướng đi u = u⁰ + ε u¹ thỏa (A_JᵀA_J + ε R_JᵀR_J) u_J = s_J đến bậc 1, tức hệ (16):
    A_JᵀA_J u⁰ = s_J,   R_JᵀR_J u⁰ + A_JᵀA_J u¹ = 0.
Hệ có nghiệm vì s_J ∈ range(A_Jᵀ) khi h⁰ ≠ 0 (c⁰_J = A_Jᵀ r⁰ = h⁰ s_J). Phần của u⁰ trong null(A_J)
được xác định bởi phép chiếu của phương trình thứ hai lên null(A_J); phần null của u¹ không ảnh hưởng
c¹ (vì A_J u¹ không đổi), nên lấy nghiệm chuẩn nhỏ nhất.
"""
import time

import numpy as np
from scipy.linalg import null_space, lstsq


class BrodieError(RuntimeError):
    pass


def _div(a0, a1, b0, b1, t0, t1):
    """(a⁰+εa¹)/(b⁰+εb¹) đến bậc 1; trả (inf, 0) nếu là O(1/ε) hoặc không xác định."""
    if abs(b0) > t0:
        return a0 / b0, (a1 * b0 - a0 * b1) / b0 ** 2
    if abs(a0) <= t0 and abs(b1) > t1:
        return a1 / b1, 0.0  # 0/0 ở bậc 0: giới hạn a¹/b¹ (bậc 1 cần bậc 2, bỏ qua)
    return np.inf, 0.0


def _positive(g, t0, t1):
    return g[0] > t0 or (abs(g[0]) <= t0 and g[1] > t1)


def _less(g, h, t0, t1):
    if g[0] < h[0] - t0:
        return True
    if g[0] > h[0] + t0:
        return False
    return g[1] < h[1] - t1


def brodie_wpos(R_train, *, max_breakpoints=None, rel_tol=1e-10):
    """Chạy LARS có ràng buộc (giai đoạn ε) của Brodie đến w̃(τ₀). Trả về dict (w, thông tin path)."""
    t_start = time.perf_counter()
    R_train = np.asarray(R_train, float)
    T, N = R_train.shape
    mu = R_train.mean(axis=0)
    rho = float(mu.mean())
    Rs = R_train / np.sqrt(T)              # Chuẩn hóa bình phương sai số theo (1.9).
    y = np.full(T, rho) / np.sqrt(T)
    A = np.vstack([np.ones(N), mu])
    a = np.array([1.0, rho])
    s0 = max(1.0, np.abs(A.T @ a).max())
    s1 = max(np.abs(Rs.T @ y).max(), np.abs(Rs.T @ Rs).max(), 1e-300)
    t0, t1 = rel_tol * s0, rel_tol * s1
    max_bp = max_breakpoints or 20 * N

    w0, w1 = np.zeros(N), np.zeros(N)

    def corr():
        c0 = A.T @ (a - A @ w0)
        c1 = -A.T @ (A @ w1) + Rs.T @ (y - Rs @ w0)
        return c0, c1

    c0, c1 = corr()
    # điểm bắt đầu: h = max_i |c_i| (từ điển)
    best = None
    for i in range(N):
        sg = np.sign(c0[i]) if abs(c0[i]) > t0 else np.sign(c1[i])
        val = (sg * c0[i], sg * c1[i])
        if best is None or _less((best[1][0], best[1][1]), val, t0, t1):
            best = (i, val, sg)
    J, S = [best[0]], [best[2]]
    h0, h1 = best[1]
    events, n_join, n_leave, n_solve = [], 0, 0, 0
    last_removed = None
    stopped = False
    for bp in range(max_bp):
        if h0 <= t0:
            stopped = True
            break
        Jv, s = np.array(J), np.array(S, float)
        AJ, RJ = A[:, Jv], Rs[:, Jv]
        G0, G1 = AJ.T @ AJ, RJ.T @ RJ
        p = lstsq(G0, s)[0]
        if np.abs(G0 @ p - s).max() > 1e-8 * max(1.0, np.abs(s).max()):
            raise BrodieError(f"s_J ∉ range(A_JᵀA_J) tại điểm gãy {bp} (|J|={len(J)}).")
        Nn = null_space(AJ)
        if Nn.shape[1]:
            M = Nn.T @ G1 @ Nn
            z = np.linalg.solve(M, -Nn.T @ G1 @ p)
            u0 = p + Nn @ z
        else:
            u0 = p
        u1 = lstsq(G0, -G1 @ u0)[0]
        n_solve += 1
        v0 = A.T @ (AJ @ u0)
        v1 = A.T @ (AJ @ u1) + Rs.T @ (RJ @ u0)
        # ứng viên bước: dừng (h⁰ → 0), thêm, loại
        cand = [((h0, 0.0), "stop", None)]
        inJ = np.zeros(N, bool)
        inJ[Jv] = True
        for i in np.where(~inJ)[0]:
            if i == last_removed:  # không cho chỉ số vừa rời active quay lại ngay (LARS-lasso, Efron et al. 2004)
                continue
            for sg in (1.0, -1.0):
                # c_i - γ v_i = sg (h - γ)  =>  γ = (h - sg c_i) / (1 - sg v_i)
                slack = (h0 - sg * c0[i], h1 - sg * c1[i])
                slope = (1 - sg * v0[i], -sg * v1[i])
                if not _positive(slope, t0, t1):
                    continue
                tied = abs(slack[0]) <= t0 and abs(slack[1]) <= t1
                g = (0.0, 0.0) if tied else _div(*slack, *slope, t0, t1)
                if np.isfinite(g[0]) and (tied or _positive(g, t0, t1)):
                    cand.append((g, "join", (i, sg)))
        for k, i in enumerate(J):
            zero_weight = abs(w0[i]) <= t0 and abs(w1[i]) <= t1
            if zero_weight and _positive((-S[k] * u0[k], -S[k] * u1[k]), t0, t1):
                cand.append(((0.0, 0.0), "leave", k))
                continue
            g = _div(-w0[i], -w1[i], u0[k], u1[k], t0 * 1e-2, t1 * 1e-2)
            if np.isfinite(g[0]) and _positive(g, t0, t1):
                cand.append((g, "leave", k))
        g, kind, info = cand[0]
        for c in cand[1:]:
            if _less(c[0], g, t0, t1):
                g, kind, info = c
        # cập nhật (tích bậc 1): w += γ u
        uf0, uf1 = np.zeros(N), np.zeros(N)
        uf0[Jv], uf1[Jv] = u0, u1
        w1 = w1 + g[0] * uf1 + g[1] * uf0
        w0 = w0 + g[0] * uf0
        h0, h1 = h0 - g[0], h1 - g[1]
        c0, c1 = corr()
        events.append(dict(bp=bp, kind=kind, gamma0=float(g[0]), h0=float(h0), size=len(J)))
        if kind == "stop":
            h0 = 0.0
            stopped = True
            break
        last_removed = None
        if kind == "join":
            i, sg = info
            J.append(int(i))
            S.append(sg)
            n_join += 1
        else:
            i = J.pop(info)
            S.pop(info)
            w0[i], w1[i] = 0.0, 0.0
            last_removed = i
            n_leave += 1
    if not stopped:
        raise BrodieError(f"Không đạt điểm gãy khả thi sau {max_bp} điểm gãy.")
    w = w0.copy()
    return dict(w=w, breakpoints=len(events), n_join=n_join,
                n_leave=n_leave, n_linear_solves=n_solve, support=sorted(int(j) for j in J),
                min_weight=float(w.min()), budget_err=float(abs(w.sum() - 1)),
                return_err=float(abs(mu @ w - rho)), seconds=time.perf_counter() - t_start,
                rho=rho, last_removed=last_removed, events=events)


def kkt_nonneg(R_train, w):
    """Sai số KKT của (1.9) không bán khống (λ hằng bỏ qua): ước lượng nhân tử đẳng thức bằng bình
    phương tối thiểu trên support, kiểm tra dừng trên support và dấu nhân tử ngoài support."""
    R_train = np.asarray(R_train, float)
    T, N = R_train.shape
    mu = R_train.mean(axis=0)
    rho = float(mu.mean())
    g = (2.0 / T) * R_train.T @ (R_train @ w - rho)
    A = np.vstack([np.ones(N), mu])
    supp = w > 1e-10
    lam = lstsq(A[:, supp].T, -g[supp])[0]
    r = g + A.T @ lam                         # = ν ≥ 0 ngoài support, = 0 trên support
    return dict(stationarity=float(np.abs(r[supp]).max()) if supp.any() else 0.0,
                dual_feas=float(max(0.0, -r[~supp].min())) if (~supp).any() else 0.0,
                primal=float(max(abs(w.sum() - 1), abs(mu @ w - rho), max(0.0, -w.min()))),
                objective=float(np.sum((R_train @ w - rho) ** 2) / T))
